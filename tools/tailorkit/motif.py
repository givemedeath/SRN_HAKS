"""Motifs drawn on cloth: a print on a shirt's chest and a woven band's pattern (the gangers' sheet, 2026-12-22: the
Koshari's sun sign and the woven trim down a jacket's fronts and round a hip cloth). Each is read where a texel lies,
in metres, so it is as sharp as the part's texture and the same on every body."""

import numpy as np

THREADS = 24  # threads across a woven band: its pattern is stepped to them, as a loom's is
REPEAT = 12  # threads along a band from one tooth of its zigzag to the next
PRINTS = ('sun sign',)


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


def woven(along, across, width):
    """Per point the thread it lies on in a woven band `width` wide: 0 the ground, 1 and 2 the pattern's two colours,
    3 a third in its small diamonds. `along` is metres down the band, `across` metres in from one of its edges. A
    border of two lines either side; between them a zigzag of stepped teeth, outlined, a diamond in each gap."""
    thread = width / THREADS
    a = np.floor(np.asarray(along, float) / thread).astype(int)
    c = np.clip(np.floor(np.asarray(across, float) / thread).astype(int), 0, THREADS - 1)
    out = np.zeros(np.shape(a), int)
    out = np.where((c == 0) | (c == THREADS - 1), 2, out)
    out = np.where(((c >= 1) & (c <= 2)) | ((c >= THREADS - 3) & (c <= THREADS - 2)), 1, out)
    inside = (c >= 4) & (c <= THREADS - 5)
    step = np.mod(a, REPEAT)
    tooth = 2 * np.abs(step - REPEAT // 2)  # 0 at a tooth's point, the field's width at its foot
    cc = c - 4
    field = THREADS - 8
    out = np.where(inside & (cc < tooth - 1), 1, out)
    out = np.where(inside & (cc >= tooth - 1) & (cc <= tooth), 2, out)
    diamond = np.abs(step - REPEAT // 2) + np.abs(cc - (field - 4))
    out = np.where(inside & (diamond <= 2), 3, out)
    return out
