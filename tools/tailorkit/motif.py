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
PRINTS = ('sun sign', 'crown', 'winged a', 'eagle', 'skull', 'grin', 'maw')
SPAN = {'sun sign': 1.0, 'crown': 0.85, 'winged a': 1.35, 'eagle': 1.55, 'skull': 1.2, 'grin': 1.15, 'maw': 1.6}  # each print's reach as a share of the sun
# sign's: a maw and an eagle's wings go across the chest, a crown is a mark on it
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


def _stroke(u, v, path, half, taper=1.0):
    """Where a line of `half` width is drawn through the points of `path`; `taper` is its width at the last as a share of
    its width at the first."""
    drawn = np.zeros(np.shape(u), bool)
    count = len(path) - 1
    for k, ((ax, ay), (bx, by)) in enumerate(zip(path, path[1:])):
        dx, dy = bx - ax, by - ay
        t = np.clip(((u - ax) * dx + (v - ay) * dy) / max(dx * dx + dy * dy, 1e-12), 0.0, 1.0)
        wide = half * (1.0 + (taper - 1.0) * (k + t) / count)
        drawn |= np.hypot(u - ax - t * dx, v - ay - t * dy) < wide
    return drawn


def _oval(u, v, middle, radii, turn=0.0):
    """Where an oval lies: its `middle`, its two `radii`, turned `turn` degrees."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    du, dv = u - middle[0], v - middle[1]
    return ((du * c + dv * s) / radii[0]) ** 2 + ((dv * c - du * s) / radii[1]) ** 2 < 1.0


def crown(u, v):
    """A crown drawn in line (the Fronts'): three points over a band."""
    outline = [(-0.78, -0.45), (-0.92, 0.55), (-0.46, 0.02), (0.0, 0.78), (0.46, 0.02), (0.92, 0.55), (0.78, -0.45), (-0.78, -0.45)]
    return _stroke(u, v, outline, 0.06) | _stroke(u, v, [(-0.80, -0.20), (0.80, -0.20)], 0.04)


def winged_a(u, v):
    """A letter A between two spread wings (the Aurora Angels')."""
    drawn = _stroke(u, v, [(-0.19, -0.42), (0.0, 0.30), (0.19, -0.42)], 0.045) | _stroke(u, v, [(-0.10, -0.16), (0.10, -0.16)], 0.036)
    side = np.abs(u)
    for k in range(5):  # each wing: five feathers fanned from the shoulder, the upper the longer
        turn = np.radians(40.0 - 17.0 * k)
        start = (0.25, 0.14 - 0.05 * k)
        long = 0.74 - 0.09 * k
        drawn |= _stroke(side, v, [start, (start[0] + long * np.cos(turn), start[1] + long * np.sin(turn))], 0.05, taper=0.35)
    return drawn


def eagle(u, v):
    """A thunderbird (the Ghost Riders'): its wings spread, their feathers hanging, its head turned, its tail fanned."""
    side = np.abs(u)
    drawn = _oval(u, v, (0.0, -0.04), (0.13, 0.30)) | _oval(u, v, (0.0, 0.34), (0.10, 0.10)) | _stroke(u, v, [(0.06, 0.35), (0.21, 0.28)], 0.04, taper=0.3)
    drawn |= _stroke(side, v, [(0.08, 0.20), (0.96, 0.52)], 0.055, taper=0.6)
    for k in range(7):  # the feathers hung from the wing's arm, the outer the shorter
        x = 0.20 + 0.12 * k
        top = 0.20 + (x - 0.08) * 0.364
        drawn |= _stroke(side, v, [(x, top), (x + 0.05, top - (0.56 - 0.055 * k))], 0.046, taper=0.4)
    for x in (-0.19, 0.0, 0.19):
        drawn |= _stroke(u, v, [(0.0, -0.28), (x, -0.80 + 0.06 * abs(x) / 0.19)], 0.055, taper=0.5)
    return drawn


def skull(u, v):
    """A horned skull (the Godz'): slanted sockets, a nose, a jaw of teeth, drips under it."""
    side = np.abs(u)
    bone = _oval(u, v, (0.0, 0.22), (0.60, 0.50)) | ((v < 0.0) & (v > -0.62) & (side < 0.42 + 0.25 * v))
    sockets = _oval(side, v, (0.27, 0.19), (0.20, 0.10), 24.0)
    nose = (v > -0.20) & (v < -0.04) & (side < 0.09 * (-0.04 - v) / 0.16 + 0.008)
    gaps = ((v < -0.31) & (np.abs(np.mod(u + 0.07, 0.14) - 0.07) < 0.018)) | ((np.abs(v + 0.31) < 0.022) & (side < 0.34))
    drawn = bone & ~sockets & ~nose & ~gaps
    drawn |= _stroke(side, v, [(0.42, 0.58), (0.63, 0.80), (0.57, 1.0)], 0.07, taper=0.25)
    for x, long in ((-0.20, 0.20), (0.02, 0.33), (0.19, 0.15)):
        drawn |= _stroke(u, v, [(x, -0.60), (x, -0.62 - long)], 0.032, taper=0.6)
    return drawn


def grin(u, v):
    """A grinning face (the Zombies'): a disc, its slanted eyes and stitched grin left bare, dripping."""
    side = np.abs(u)
    face = np.hypot(u, v - 0.10) < 0.78
    eyes = _oval(side, v, (0.30, 0.32), (0.20, 0.12), 22.0)
    curve = -0.22 + 0.42 * (u / 0.62) ** 2
    mouth = (side < 0.62) & (np.abs(v - curve) < 0.15 * (1.0 - (u / 0.62) ** 2) + 0.02)
    stitches = np.abs(np.mod(u, 0.155) - 0.0775) < 0.02
    drawn = face & ~eyes & ~(mouth & ~stitches)
    for x, top, long in ((-0.35, -0.55, 0.28), (0.0, -0.66, 0.40), (0.30, -0.58, 0.22)):
        drawn |= _stroke(u, v, [(x, top), (x, top - long)], 0.05, taper=0.6)
    return drawn


def maw(u, v):
    """A maw of long teeth (the Brain Eaters'): a row hung from above and a row stood from below, its corners drawn up."""
    step = 0.22
    reach = np.clip(1.0 - np.abs(u) ** 3, 0.0, 1.0)
    drawn = np.zeros(np.shape(u), bool)
    for shift, curve, up in ((0.0, 0.12 + 0.38 * u * u, -1.0), (0.5, -0.50 + 0.38 * u * u, 1.0)):
        tooth = np.floor(u / step + 0.5 - shift)
        t = u / step - shift - tooth
        long = (0.30 + 0.10 * np.sin(2.4 * tooth + 1.0 + shift)) * reach * (1.0 - 2.0 * np.abs(t))
        into = (v - curve) * up
        drawn |= (into > 0.0) & (into < long)
    return drawn & (np.abs(u) < 1.0)


def printed(name, u, v, size):
    """Where the print `name` (`PRINTS`) is drawn about its middle, `u` across and `v` up from it; `size` is a sun
    sign's reach, and each print's its own share of that (`SPAN`)."""
    if name == 'sun sign':
        return sun_sign(u, v, size)
    size = size * SPAN[name]
    return {'crown': crown, 'winged a': winged_a, 'eagle': eagle, 'skull': skull, 'grin': grin, 'maw': maw}[name](np.asarray(u, float) / size, np.asarray(v, float) / size)


# Capital letters as strokes on a grid four wide and six tall, for a word painted by hand (`lettered`)
_P = [(0, 0), (0, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]
LETTERS = {
    'A': ([(0, 0), (0, 4), (2, 6), (4, 4), (4, 0)], [(0, 2.6), (4, 2.6)]),
    'B': (_P, [(3, 3), (4, 2), (4, 1), (3, 0), (0, 0)]),
    'C': ([(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1)],),
    'D': ([(0, 0), (0, 6), (2.5, 6), (4, 4.5), (4, 1.5), (2.5, 0), (0, 0)],),
    'E': ([(4, 6), (0, 6), (0, 0), (4, 0)], [(0, 3), (3, 3)]),
    'F': ([(4, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]),
    'G': ([(4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0), (3, 0), (4, 1), (4, 3), (2.2, 3)],),
    'H': ([(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]),
    'I': ([(2, 0), (2, 6)],),
    'J': ([(4, 6), (4, 1), (3, 0), (1, 0), (0, 1)],),
    'K': ([(0, 0), (0, 6)], [(4, 6), (0, 3), (4, 0)]),
    'L': ([(0, 6), (0, 0), (4, 0)],),
    'M': ([(0, 0), (0, 6), (2, 3), (4, 6), (4, 0)],),
    'N': ([(0, 0), (0, 6), (4, 0), (4, 6)],),
    'O': ([(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)],),
    'P': (_P,),
    'Q': ([(1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 1), (3, 0), (1, 0)], [(2.4, 1.6), (4, 0)]),
    'R': (_P, [(2, 3), (4, 0)]),
    'S': ([(4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3), (3, 3), (4, 2), (4, 1), (3, 0), (1, 0), (0, 1)],),
    'T': ([(0, 6), (4, 6)], [(2, 6), (2, 0)]),
    'U': ([(0, 6), (0, 1), (1, 0), (3, 0), (4, 1), (4, 6)],),
    'V': ([(0, 6), (2, 0), (4, 6)],),
    'W': ([(0, 6), (1, 0), (2, 4), (3, 0), (4, 6)],),
    'X': ([(0, 0), (4, 6)], [(0, 6), (4, 0)]),
    'Y': ([(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]),
    'Z': ([(0, 6), (4, 6), (0, 0), (4, 0)],),
}
LETTERED = (5.6, 0.085, 0.12)  # a letter's advance in grid squares; a stroke's half width and how far a letter is thrown off its line, as shares of its height


def lettered(text, u, v, tall, neat=False):
    """Where the word `text` (capitals, `LETTERS`) is painted by hand about its middle, `u` across and `v` up from it,
    its letters `tall`: each thrown a little off the line and leant its own way, its strokes thinning to their ends.
    `neat`: stencilled or printed, not painted by hand: every letter on the line, upright, its strokes even."""
    text = str(text).upper()
    unknown = sorted(set(text) - set(LETTERS) - {' '})
    if unknown:
        raise ValueError('lettering has no stroke for: ' + ' '.join(unknown))
    square = tall / 6.0
    advance, half, thrown = LETTERED[0] * square, LETTERED[1] * tall, LETTERED[2] * tall
    u, v = np.asarray(u, float), np.asarray(v, float)
    drawn = np.zeros(np.shape(u), bool)
    start = -advance * len(text) / 2 + (advance - 4 * square) / 2
    for k, letter in enumerate(text):
        if letter == ' ':
            continue
        wobble = (0.0, 0.0) if neat else (np.sin(12.9898 * (k + 1) * (ord(letter) % 7 + 1)), np.sin(78.233 * (k + 1) + ord(letter)))  # the same for a word every time it is drawn
        lean = 0.10 * wobble[1]
        lu = u - start - k * advance
        lv = v + tall / 2 - thrown * wobble[0]
        lu = lu - lean * lv  # leant about its foot
        for path in LETTERS[letter]:
            drawn |= _stroke(lu / square, lv / square, path, half / square, taper=1.0 if neat else 0.7)
    return drawn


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
