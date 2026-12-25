"""Work boots (user, 2026-12-05: "the shoes don't look good at all"): a shoe shrink-wrapped round the bare foot comes
out a pointed slipper, so a boot is shaped on a last instead.

The last is a solid drawn round the foot: per slice along it (heel to toe) a section flat underneath, widest a little
above the sole and rounding over the top, as wide and tall as the foot there and `LOOSE` more; a toe box from the ball
on, its height kept and its tip rounded in plan and in elevation; the heel rounded behind. The shoe `tailor.fitted`
cuts from the foot is pushed out onto it below the ankle (`TOP`), eased into the shaft above, which the trousers
cover and the seam contract shapes. Under it a sole of its own: a slab round the last's outline standing `WELT` out,
thicker under the heel, its toe sprung up.

Every measure is the Human male's (`REFERENCE`): a last scales its lengths by the foot's length over his and its
heights by its ankle's height over his (`size`, `rise`), so a Troll's boot is a Troll's and a Dwarf's a Dwarf's
(2026-12-05: a Dwarf's toe box stood above his ankle's plane)."""

import numpy as np

from .tailor import _smooth, relaxed

LOOSE = 0.008  # metres the last stands off the bare foot
TOE, HEEL = 0.012, 0.008  # metres the last runs past the foot's toe and heel
BALL = 0.60  # from here along the last (0 heel, 1 toe) its toe box keeps the ball's height
TIP, NOSE = 0.22, 0.07  # the last's front this share of its length rounds off to the tip in plan, and this share in elevation: a blunt toe
BACK = 0.12  # and its heel this share
TOE_DROP = 0.12  # the toe box's top falls by this share of the ball's height to the tip
LEAST_TALL = ((0.0, 0.30, 0.60, 1.0), (0.115, 0.115, 0.074, 0.070))  # metres above the ground the last stands at the least along it: a boot's throat and toe box, not a foot's slope
WIDEST = 0.22  # the section's widest line, as a share of its height over the sole
TOP, EASE = 0.105, 0.035  # metres above the ground the boot is the last's, easing into the shaft over the next
SPRING = 0.012  # metres the toe's underside lifts at the tip
SLAB = 0.030  # metres the sole's top stands above the ground
ARCH = (0.28, 0.58, 0.007)  # the sole's underside lifts this much between the heel block and the ball: the heel's step
WELT = 0.0055  # metres the sole stands out round the last
SLAB_AROUND = 96
REFERENCE = (0.298, 0.140)  # metres: the Human male's foot, heel to toe, and his ankle's height over the ground under it
BINS = 48
# A kind of shoe is the work boot's last with some of its measures its own (`Last.style`). A derby shoe (the office
# worker, 2026-12-16): lower over the instep and the toes, its toe longer and rounding off sooner, on a thin leather
# sole with a stepped heel, closer on the foot.
STYLES = {
    'work boots': {},
    'derby shoes': {'LOOSE': 0.006, 'TOE': 0.016, 'LEAST_TALL': ((0.0, 0.30, 0.60, 1.0), (0.098, 0.098, 0.060, 0.050)), 'TOE_DROP': 0.30,
                    'TIP': 0.32, 'NOSE': 0.10, 'TOP': 0.090, 'SLAB': 0.017, 'ARCH': (0.30, 0.60, 0.009), 'WELT': 0.0035, 'SPRING': 0.010},
    # a sneaker (the convenience clerk, 2026-12-22): low and close as the derby, a rounder toe, on a thick rubber sole
    # nearly flat underneath
    'sneakers': {'LOOSE': 0.007, 'TOE': 0.012, 'LEAST_TALL': ((0.0, 0.30, 0.60, 1.0), (0.102, 0.102, 0.066, 0.056)), 'TOE_DROP': 0.22,
                 'TIP': 0.27, 'NOSE': 0.09, 'TOP': 0.094, 'SLAB': 0.027, 'ARCH': (0.28, 0.58, 0.002), 'WELT': 0.0045, 'SPRING': 0.014},
}


def _frame(foot):
    plan = foot[:, :2]
    middle = plan.mean(axis=0)
    main = np.linalg.svd(plan - middle, full_matrices=False)[2][0]
    main = main if main[1] > 0 else -main  # heel to toe: the toe is forward, +y
    return middle, main, np.array([-main[1], main[0]])


class Last:
    """The last round one bare foot (`foot` its points) standing on `ground`, its ankle at the height `ankle` (none:
    the Human male's). `style` gives the measures of a kind of shoe that are not the work boot's (`STYLES`)."""

    def __init__(self, foot, ground, ankle=None, style=None):
        foot = np.asarray(foot, float)
        self.ground = float(ground)
        own = dict(style or {})
        self.style = lambda name: own.get(name, globals()[name])
        LOOSE, TOE, HEEL, LEAST_TALL, TOE_DROP, TIP, NOSE, BACK, BALL, TOP, EASE, SLAB, ARCH, WELT, SPRING = (self.style(name) for name in (
            'LOOSE', 'TOE', 'HEEL', 'LEAST_TALL', 'TOE_DROP', 'TIP', 'NOSE', 'BACK', 'BALL', 'TOP', 'EASE', 'SLAB', 'ARCH', 'WELT', 'SPRING'))
        self.arch_span = ARCH[:2]
        self.middle, self.main, self.side = _frame(foot)
        a, x, z = self._local(foot)
        self.size = float(np.ptp(a)) / REFERENCE[0]
        self.rise = 1.0 if ankle is None else (float(ankle) - self.ground) / REFERENCE[1]
        size, rise = self.size, self.rise
        self.top, self.ease, self.slab, self.welt = TOP * rise, EASE * rise, SLAB * rise, WELT * size
        self.spring, self.arch = SPRING * rise, ARCH[2] * rise
        loose = LOOSE * size
        low = z < self.top + 0.04 * rise  # the foot, not the leg above it
        self.lo, self.hi = a[low].min() - HEEL * size, a[low].max() + TOE * size
        t = self._t(a)
        edges = np.linspace(0.0, 1.0, BINS + 1)
        self.at = (edges[:-1] + edges[1:]) / 2
        width, centre, tall = (np.full(BINS, np.nan) for _ in range(3))
        which = np.clip(np.searchsorted(edges, t) - 1, 0, BINS - 1)
        for k in range(BINS):
            mine = (which == k) & low
            if mine.any():
                left, right = x[mine].min(), x[mine].max()
                width[k], centre[k], tall[k] = (right - left) / 2 + loose, (left + right) / 2, min(z[mine].max(), self.top + 0.04 * rise) + loose
        ok = ~np.isnan(width)
        width, centre, tall = (np.interp(self.at, self.at[ok], q[ok]) for q in (width, centre, tall))
        for _ in range(3):  # evened along the foot: no toe or ankle bone stands out of the line
            width[1:-1] = np.maximum(width[1:-1], (width[:-2] + width[2:]) / 2)
            tall[1:-1] = np.maximum(tall[1:-1], (tall[:-2] + tall[2:]) / 2)
            centre[1:-1] = (centre[:-2] + 2 * centre[1:-1] + centre[2:]) / 4
        tall = np.maximum(tall, np.interp(self.at, LEAST_TALL[0], np.asarray(LEAST_TALL[1]) * rise))
        ball = int(np.searchsorted(self.at, BALL))
        front = self.at > BALL
        on = np.clip((self.at - BALL) / (1 - BALL), 0, 1)
        width = np.where(front, np.maximum(width, width[ball]), width)
        tall = np.where(front, np.maximum(tall, tall[ball] * (1 - TOE_DROP * on ** 1.6)), tall)
        centre = np.where(front, centre[ball] + (centre - centre[ball]) * 0.6, centre)  # the box follows the big toe's side, less
        tip = np.clip((self.at - (1 - TIP)) / TIP, 0, 1)
        back = np.clip((BACK - self.at) / BACK, 0, 1)
        nose = np.clip((self.at - (1 - NOSE)) / NOSE, 0, 1)
        self.round = np.sqrt(np.clip(1 - tip ** 2, 0, 1)) * np.sqrt(np.clip(1 - back ** 2, 0, 1))
        self.nose = np.sqrt(np.clip(1 - nose ** 2, 0, 1))
        self.width, self.centre, self.tall = width, centre, tall
        self.bottom = 0.004 * rise + self.spring * np.clip((self.at - 0.72) / 0.28, 0, 1) ** 2

    def _local(self, points):
        rel = points[:, :2] - self.middle
        return rel @ self.main, rel @ self.side, points[:, 2] - self.ground

    def _t(self, a):
        return (a - self.lo) / (self.hi - self.lo)

    def _slice(self, t):
        q = lambda table: np.interp(t, self.at, table)
        r = np.interp(t, self.at, self.round, left=0.0, right=0.0)
        bottom, tall = q(self.bottom), q(self.tall)
        widest = bottom + WIDEST * (tall - bottom)
        top = widest + (tall - widest) * np.interp(t, self.at, self.nose, left=0.0, right=0.0)
        return q(self.centre), q(self.width) * r, bottom, widest, top

    def value(self, points):
        """Per point, under 1 inside the last, 1 on it, over 1 outside."""
        a, x, z = self._local(points)
        t = self._t(a)
        centre, width, bottom, widest, top = self._slice(t)
        dx = np.abs(x - centre) / np.maximum(width, 1e-6)
        up = (z - widest) / np.maximum(top - widest, 1e-6)
        down = (widest - z) / np.maximum(widest - bottom, 1e-6)
        over = dx ** 2.4 + np.maximum(up, 0) ** 2.4
        under = (dx ** 6 + np.maximum(down, 0) ** 6)
        out = np.where(z > widest, over, under)
        return np.where((t < 0) | (t > 1) | (width < 1e-5), 1e6, out)

    def core(self, points):
        """Per point, the point on the last's spine it is pushed out from."""
        a, _, _ = self._local(points)
        t = np.clip(self._t(a), 0.10, 0.80)
        centre, _, bottom, widest, top = self._slice(t)
        a = self.lo + t * (self.hi - self.lo)
        flat = self.middle + np.outer(a, self.main) + np.outer(centre, self.side)
        return np.column_stack([flat, self.ground + (bottom + widest) / 2 + 0.25 * (top - widest)])

    def pushed(self, points):
        """`points` inside the last pushed out along the ray from its spine onto it; those outside it kept."""
        points = np.asarray(points, float)
        core = self.core(points)
        ray = points - core
        low, high = np.ones(len(points)), np.full(len(points), 1.0)
        outside = self.value(points) >= 1.0
        grow = ~outside
        for _ in range(12):  # the far bound: doubled until outside
            probe = core + high[:, None] * ray
            still = grow & (self.value(probe) < 1.0)
            if not still.any():
                break
            low = np.where(still, high, low)
            high = np.where(still, high * 1.6, high)
        for _ in range(28):
            mid = (low + high) / 2
            inside = self.value(core + mid[:, None] * ray) < 1.0
            low, high = np.where(inside, mid, low), np.where(inside, high, mid)
        return np.where(outside[:, None], points, core + high[:, None] * ray)

    def outline(self, around=SLAB_AROUND):
        """(points, t): round the last's widest outline on the ground, stood its welt out, and each point's share along
        it (0 heel, 1 toe), the points closer together round the heel and the toe."""
        lean = np.linspace(0, 2 * np.pi, around, endpoint=False)
        t = 0.5 - 0.5 * np.cos(lean)
        centre, width, _, _, _ = self._slice(np.clip(t, 1e-4, 1 - 1e-4))
        x = centre + np.sign(np.sin(lean)) * (np.maximum(width, 0.0) + self.welt)
        a = self.lo - self.welt + t * (self.hi - self.lo + 2 * self.welt)
        flat = self.middle + np.outer(a, self.main) + np.outer(x, self.side)
        return np.column_stack([flat, np.full(around, self.ground)]), t


def shape(last):
    """A shape (`tailor.fitted`'s): the shoe pushed out onto `last` below its top, eased into its shaft above."""
    def apply(shell, base, ways, faces):
        def hold(points):
            pushed = last.pushed(points)
            weight = 1.0 - _smooth(last.top, last.top + last.ease, points[:, 2] - last.ground)
            return points + weight[:, None] * (pushed - points)
        return relaxed(hold(np.array(shell, float)), base, faces, hold, rounds=40)
    return apply


def slab(last):
    """(v, f): the boot's sole under `last`: its outline at the ground and at its top (higher under the heel), a
    rounded edge between, a flat tread underneath (its toe sprung) and a top inside the boot, faces turned out."""
    edge, t = last.outline()
    arch = _smooth(last.arch_span[0], last.arch_span[0] + 0.02, t) * (1 - _smooth(last.arch_span[1] - 0.08, last.arch_span[1], t))
    top = np.full(len(t), last.ground + last.slab)
    floor = last.ground - 0.003 + last.spring * np.clip((t - 0.72) / 0.28, 0, 1) ** 2 + last.arch * arch
    inward = edge[:, :2].mean(axis=0) - edge[:, :2]
    inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    n = len(edge)
    rings = []
    for up, back in ((0.0, 0.0025), (0.12, 0.0), (0.88, 0.0), (1.0, 0.002), (1.0, last.welt + 0.004)):
        ring = edge.copy()
        ring[:, :2] += back * inward
        ring[:, 2] = floor + up * (top - floor)
        rings.append(ring)
    under = rings[0].mean(axis=0, keepdims=True)
    under[0, 2] = last.ground - 0.003
    v = np.concatenate(rings + [under, rings[-1].mean(axis=0, keepdims=True)])
    k = np.arange(n)
    j = (k + 1) % n
    f = []
    for r in range(len(rings) - 1):
        lower, upper = r * n, (r + 1) * n
        f += [np.column_stack([lower + k, lower + j, upper + j]), np.column_stack([lower + k, upper + j, upper + k])]
    bottom, cover = len(v) - 2, len(v) - 1
    last_ring = (len(rings) - 1) * n
    f += [np.column_stack([np.full(n, bottom), j, k]), np.column_stack([np.full(n, cover), last_ring + k, last_ring + j])]
    f = np.concatenate(f)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0:  # turned in: turned out
        f = f[:, ::-1]
    return v, f
