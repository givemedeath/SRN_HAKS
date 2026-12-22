"""Motifs drawn on cloth: a print on a shirt's chest and a woven band's pattern (the gangers' sheet, 2026-12-22: the
Koshari's sun sign and the woven trim down a jacket's fronts and round a hip cloth). Each is read where a texel lies,
in metres, so it is as sharp as the part's texture and the same on every body.

A woven band is strips side by side across its width (`BANDS`), each a number of threads wide and stepped to them, as
a loom's pattern is. A point's thread is a colour's code: 0 the ground, 1 and 2 the band's two main colours, 3 a
third, 4 and 5 the first and the second drawn darker (a painter has few channels: a darker shade of one is another
yarn)."""

from math import lcm

import numpy as np

from tools.armorkit import texture

THREADS = 24  # threads across the zigzag band
REPEAT = 12  # threads along it from one tooth of its zigzag to the next
PRINTS = ('sun sign',)
CODES = 6


def sun_sign(u, v, size):
    """Where a sun sign is drawn about its middle: `u` across and `v` up from it, `size` from the middle to the end
    of its longest rays. A ring, and to each of the four sides four rays, the middle two the longer."""
    u, v = np.asarray(u, float) / size, np.asarray(v, float) / size
    drawn = np.abs(np.hypot(u, v) - 0.25) < 0.05
    for along, across in ((np.abs(u), np.abs(v)), (np.abs(v), np.abs(u))):
        drawn |= (np.abs(across - 0.065) < 0.032) & (along > 0.38) & (along < 1.0)
        drawn |= (np.abs(across - 0.195) < 0.032) & (along > 0.40) & (along < 0.74)
    return drawn


def printed(name, u, v, size):
    """Where the print `name` (`PRINTS`) is drawn."""
    return {'sun sign': sun_sign}[name](u, v, size)


def _zigzag(a, c, n, arg):
    """A border of two lines either side; between them a zigzag of stepped teeth, outlined, a diamond in each gap."""
    out = np.zeros(np.shape(a), int)
    out = np.where((c == 0) | (c == n - 1), 2, out)
    out = np.where(((c >= 1) & (c <= 2)) | ((c >= n - 3) & (c <= n - 2)), 1, out)
    inside = (c >= 4) & (c <= n - 5)
    step = np.mod(a, REPEAT)
    tooth = 2 * np.abs(step - REPEAT // 2)  # 0 at a tooth's point, the field's width at its foot
    cc = c - 4
    field = n - 8
    out = np.where(inside & (cc < tooth - 1), 1, out)
    out = np.where(inside & (cc >= tooth - 1) & (cc <= tooth), 2, out)
    diamond = np.abs(step - REPEAT // 2) + np.abs(cc - (field - 4))
    return np.where(inside & (diamond <= 2), 3, out)


def _line(a, c, n, code):
    return np.full(np.shape(a), code, int)


def _checks(a, c, n, code):
    """Blocks two threads long, set off from one row to the next."""
    return np.where(np.mod(a // 2 + c, 2) == 0, code, 0)


def _teeth(a, c, n, up):
    """Triangles `n` threads tall side by side, their feet on the strip's first thread (`up`) or its last."""
    reach = n - np.abs(np.mod(a, 2 * n) - n)
    return np.where((c if up else n - 1 - c) < reach, 1, 0)


def _diamonds(a, c, n, arg):
    """Stepped diamonds as tall as the strip (`n` odd), outlined, a third colour at each one's heart, a dot between."""
    half, period = n // 2, n + 3
    step = np.mod(a, period) - period // 2
    reach = np.abs(step) + np.abs(c - half)
    out = np.where(reach == half, 2, np.where(reach < half, 1, 0))
    out = np.where(reach <= 1, 3, out)
    return np.where((np.mod(a, period) == 0) & (c == half), 5, out)


def _medallions(a, c, n, arg):
    """Large stepped medallions as tall as the strip (`n` odd, 15 or more): an outline, a broad ring, a dark line, a
    paler ring and a cross at the heart; between two of them a small triangle on either edge."""
    half = n // 2
    period = n + 5
    step = np.mod(a, period) - period // 2
    cc = c - half
    reach = np.abs(step) + np.abs(cc)
    out = np.zeros(np.shape(a), int)
    out = np.where(reach == half, 2, out)
    out = np.where((reach < half) & (reach >= half - 3), 1, out)
    out = np.where(reach == half - 4, 4, out)
    out = np.where((reach < half - 4) & (reach >= half - 6), 5, out)
    cross = ((step == 0) & (np.abs(cc) <= 2)) | ((cc == 0) & (np.abs(step) <= 2))
    out = np.where(cross, 2, out)
    between = period // 2 - np.abs(step) + np.minimum(c, n - 1 - c)
    return np.where((reach > half) & (between <= 2), 1, out)


STRIPS = {'zigzag': (_zigzag, lambda n: REPEAT), 'line': (_line, lambda n: 1), 'checks': (_checks, lambda n: 4), 'teeth': (_teeth, lambda n: 2 * n),
          'diamonds': (_diamonds, lambda n: n + 3), 'medallions': (_medallions, lambda n: n + 5)}  # each: its threads' codes, and the threads along it till it repeats
EDGE = (('line', 1, 2), ('line', 2, 1), ('line', 1, 0))  # a band's edge: a line of the second colour, two of the first, one of ground
BANDS = {  # each strip: its kind, its threads across, what it is drawn with
    'zigzag': (('zigzag', THREADS, None),),
    'trim': (*EDGE, ('diamonds', 9, None), ('line', 1, 0), ('checks', 2, 2), ('line', 1, 0), ('teeth', 5, False), *EDGE[::-1]),  # a jacket's front
    'border': (*EDGE, ('checks', 2, 2), ('line', 1, 0), ('medallions', 21, None), ('line', 1, 0), ('checks', 2, 2), ('line', 1, 0), ('teeth', 5, False), *EDGE[::-1]),  # a hip cloth's foot
    'sleeve': (*EDGE, ('diamonds', 11, None), *EDGE[::-1]),
    'stripe': (('line', 1, 2), ('line', 1, 1), ('teeth', 6, True), ('line', 1, 1), ('line', 1, 2)),
}


def threads(band='zigzag'):
    """How many threads wide the band is."""
    return sum(n for _, n, _ in BANDS[band])


def repeat(band='zigzag'):
    """How many threads along the band its pattern takes to come round again."""
    return lcm(*(STRIPS[kind][1](n) for kind, n, _ in BANDS[band]))


WORN = (20.0, 0.6, 0.20)  # a worn band: how far apart two yarns of one colour are dyed, in shades; how far a faded patch's yarn is drawn towards the
# ground's shade at the brief's `wear` 1; and the share of its grain under which, at `wear` 1, a yarn is worn through to the ground


def worn(points, picked, shades, wear, seed):
    """(codes, shades) per point of woven thread as it has worn (user, 2026-12-22: "looks too clean and crisp too.
    Outfits need to look at least a little worn and more natural"): `picked` its codes (`woven`), `shades` each code's
    shade. No two yarns are dyed alike; in patches the colours have faded towards the ground's; here and there a
    yarn is worn through and the ground shows."""
    picked, shades = np.asarray(picked, int), np.asarray(shades, float)
    shade = shades[picked]
    yarn = picked > 0
    shade = shade + yarn * WORN[0] * (texture.grain(points, 0.0021, seed=seed) - 0.5)
    patch = np.clip((texture.grain(points, 0.04, seed=seed + 1) - 0.40) / 0.40, 0.0, 1.0)
    shade = shade - yarn * wear * WORN[1] * patch * (shade - shades[0])
    through = yarn & (texture.grain(points, 0.0026, seed=seed + 2) < WORN[2] * wear)
    return np.where(through, 0, picked), np.where(through, shades[0] + 6.0, shade)


def woven(along, across, width, band='zigzag'):
    """Per point the thread it lies on (a colour's code, the module's note) in the woven band `band` (`BANDS`), `width`
    wide. `along` is metres down the band, `across` metres in from one of its edges."""
    total = threads(band)
    thread = width / total
    a = np.floor(np.asarray(along, float) / thread).astype(int)
    c = np.clip(np.floor(np.asarray(across, float) / thread).astype(int), 0, total - 1)
    out = np.zeros(np.shape(a), int)
    start = 0
    for kind, n, arg in BANDS[band]:
        out = np.where((c >= start) & (c < start + n), STRIPS[kind][0](a, c - start, n, arg), out)
        start += n
    return out
