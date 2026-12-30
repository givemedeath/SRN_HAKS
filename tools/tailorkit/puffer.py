"""Raised zip, pull and slanted hand pockets on the fitted street vendor's puffer."""
import numpy as np

from . import trim


# The trim id is constant on each disconnected piece. The second field carries
# the distance across the tape, or from the pocket opening, in metres.
TAPE, WELT, HARDWARE = 1, 2, 3


def strip(rows, lift, across):
    v, f, weights, _ = trim.panel(rows, lift, forward=True)
    return v, f, weights, np.tile(across, 2 * len(rows))


def tape(surface, side, levels):
    """One half runs along each open rim. The closed coat has one continuous tape."""
    s = surface.scale
    across = np.array([0., 0.003, 0.006, 0.013, 0.016]) * s
    rise = np.array([0.007, 0.007, 0.003, 0.0035, 0.0015]) * s
    if not surface.open:
        across = np.r_[-across[:0:-1], across]
        rise = np.r_[rise[:0:-1], rise]
    def row(z):
        # A sliver of the shell can cut the section short within a millimetre of height (the Large Dwarf woman at
        # her collar, 2026-12-29): the row is taken a millimetre or two beside it. The first try is the level itself.
        for nudge in (0., 0.001, -0.001, 0.002, -0.002):
            try:
                return surface.row(side, z + nudge * s, across)
            except ValueError:
                if nudge == -0.002:
                    raise
    return strip([row(z) for z in levels], rise, across)


def pocket(surface, side):
    """A folded facing and recessed opening following the baffles on each hip."""
    s = surface.scale
    across = np.array([-0.005, 0., 0.004, 0.012, 0.021, 0.025]) * s
    low, high = surface.bottom + 0.083 * s, surface.bottom + 0.238 * s
    start, end = 0.115 * s, 0.166 * s
    if surface.open:
        # Anchor both ends, then keep the welt straight in front view even across baffles.
        start, end = (side * (surface.row(side, z, [distance * s])[0][0, 0] - surface.torso[0])
                      for z, distance in ((low, 0.035), (high, 0.110)))
    # On a slim body the open coat's front ends before the welt's top does (the Elves, 2026-12-29): the top comes in
    # until the whole welt lies on the front. The first try is the welt as drawn.
    for cut in np.arange(0., 0.0401, 0.0025) * s:
        try:
            rows = [surface.row(side, z, inset + across, projected=True)
                    for z, inset in zip(np.linspace(low, high, 17), np.linspace(start, end - cut, 17))]
            break
        except ValueError:
            if cut >= 0.04 * s or not surface.open:
                raise
    return strip(rows, s * np.array([0.003, 0.003, 0.011, 0.010, 0.007, 0.002]), across)


def pull(anchor, weight, scale, slope):
    """An open, chamfered metal tab. One binding keeps the opening rigid as the coat bends."""
    # Consecutive rings go around the outside, over the bevel, down the hole and back underneath.
    loop = np.array([[-0.7, 0.], [0.7, 0.], [1., 0.1], [1., 0.9], [0.7, 1.], [-0.7, 1.],
                     [-1., 0.9], [-1., 0.1]])
    rings = []
    for width, top, length, lift in [(9, 1, 39, 0), (9, 1, 39, 3), (8, 2, 37, 4),
                                      (4, 10, 21, 4), (4, 10, 21, 0)]:
        x = width * loop[:, 0]
        down = (top + length * loop[:, 1]) / np.hypot(1., slope)
        rings.append(anchor + np.column_stack((x, lift + down * slope, -down)) * (scale / 1000))
    v = np.vstack(rings)
    ids = np.arange(len(v)).reshape(len(rings), len(loop))
    a, b = ids.ravel(), np.roll(ids, -1, axis=1).ravel()
    c, d = (idx + len(loop) for idx in (b, a))
    faces = np.vstack([np.column_stack((a, b, c)), np.column_stack((a, c, d))]) % len(v)
    return v, faces, np.tile(weight, (len(v), 1)), np.zeros(len(v))


def hardware(surface, z):
    """Slider at the collar when zipped or at the foot of the wearer's right tape when open."""
    s = surface.scale
    def centre(at):
        v, w = surface.row(1, at, [0.003 * s if surface.open else 0.])
        return v[0], w[0]
    if not surface.open:
        # Avoid burying the tab in a steep fold at the base of the collar.
        for level in np.linspace(z, z - 0.10 * s, 14):
            if centre(level - 0.04 * s)[0][1] - centre(level)[0][1] < 0.032 * s:
                z = level
                break
    anchor, weight = centre(z)
    # Measure the slider along the zip rather than vertically on a steep collar.
    tangent = (centre(z + 0.01 * s)[0] - centre(z - 0.01 * s)[0]) / (0.02 * s)
    rows = []
    for offset, width in [(-0.013, 0.007), (-0.010, 0.009), (0.006, 0.013), (0.012, 0.010)]:
        point, _ = centre(z + offset * s / np.linalg.norm(tangent))
        rows.append((point + np.linspace(-width, width, 4)[:, None] * [s, 0., 0.], np.tile(weight, (4, 1))))
    yield 'slider', HARDWARE, trim.panel(rows, s * np.array([0.008, 0.014, 0.014, 0.008]), forward=True)
    # Keep the tab outside the next rise, with its top seated in the slider.
    slope = max([0.] + [(centre(z - drop * s)[0][1] - anchor[1]) / (drop * s)
                       for drop in (0.012, 0.024, 0.040)])
    yield 'pull', HARDWARE, pull(anchor + [0., 0.012 * s, 0.], weight, s, slope)


def pieces(surface):
    s = surface.scale
    low, high = surface.bottom + 0.005 * s, surface.top - 0.006 * s
    if not surface.open:
        # Stop above a turned-under hem if the two tape edges would wrap around the fold.
        for offset in np.arange(5, 26, 2):
            low = surface.bottom + offset * 0.001 * s
            points, _ = surface.row(1, low, np.array([-0.016, 0., 0.016]) * s)
            if np.ptp(points[:, 1]) <= 0.016 * s:
                break
    levels = np.linspace(low, high, 62)
    if surface.open:
        for side, name in ((-1, 'leftTape'), (1, 'rightTape')):
            # Each tape as far as its own rim runs, and 2 mm short of an end that stops early: the section through
            # the rim's last vertex is a point.
            foot, head = surface.rims[side]
            own = levels if foot <= low and head >= high else np.linspace(max(low, foot + 0.002 * s), min(high, head - 0.002 * s), len(levels))
            yield name, TAPE, tape(surface, side, own)
    else:
        yield 'zip', TAPE, tape(surface, 1, levels)
    for side, name in ((-1, 'leftPocket'), (1, 'rightPocket')):
        yield name, WELT, pocket(surface, side)
    yield from hardware(surface, low + 0.052 * s if surface.open else high - 0.035 * s)


def attach(vertices, faces, matrix, marks):
    surface = trim.Front(vertices, faces, matrix, marks)
    return trim.attach(vertices, faces, matrix, marks, surface, pieces(surface))
