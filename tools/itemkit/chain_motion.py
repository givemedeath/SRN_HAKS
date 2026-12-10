"""Swing a jointed weapon (a chain, a nunchaku's loose stick) from the hand that holds it.

A weapon model that carries clips named like the body's plays each with the body: the shipped Whip is the base game's
own example. This module makes those clips. It samples the hand through a body clip, hangs a chain of rigid segments from
a point fixed in the hand, and writes the segments' turns as orientation keys for an ASCII model.

The chain is particles at the joints (`segments` lengths, `masses` one per far joint) kept at their distances, under
gravity, above the floor and outside rough capsules round the body. Nothing here grants an approval: a swing is judged
in the client.
"""
import concurrent.futures
import math

import numpy as np

from tools.headkit.common import require
from tools.phenomorpher.phenomorpher.engine.native_motion import sample

STEP, GRAVITY, SWEEPS, FLOOR = 1 / 240, 9.81, 12, 0.02
KEYS = 30                   # orientation keys a second
DRAG = 1.2                  # of the speed, lost a second: air and joint friction, so a held pose comes to rest
GRIP = 12.                  # of the sideways speed, lost a second by what lies on the floor; ground clips only
SETTLE, WARM = 3.0, 0.25    # seconds a chain hangs before a looping clip is recorded; the body's blend into an attack
# Rough body: (from node, to node, radius in metres) at the Human's size.
BODY = (('pelvis_g', 'torso_g', .15), ('torso_g', 'neck_g', .16), ('neck_g', 'head_g', .10), ('lthigh_g', 'lshin_g', .09),
        ('rthigh_g', 'rshin_g', .09), ('lshin_g', 'lfoot_g', .07), ('rshin_g', 'rfoot_g', .07))
# A clip that starts on the ground: the clip whose end its chain starts from. Any other starts from the ready stance.
BEFORE = {'kdbckps': 'kdbck', 'kdbckdmg': 'kdbckps', 'kdbckdie': 'kdbckps', 'gustandb': 'kdbckps', 'deadbck': 'kdbckdie', 'gutokdb': 'deadbck',
          'kdfntps': 'kdfnt', 'kdfntdmg': 'kdfntps', 'kdfntdie': 'kdfntps', 'gustandf': 'kdfntps', 'deadfnt': 'kdfntdie', 'gutokdf': 'deadfnt'}


def loops(name):
    """Whether a body clip is held or repeats, so that its chain must end where it began."""
    return any(part in name for part in ('ready', 'walk', 'run', 'turn', 'pause', 'dead', 'spasm', 'default', 'kdbckps', 'kdfntps'))


def unit(v):
    return v / np.linalg.norm(v)


def turn(a, b):
    """The least rotation matrix that takes unit vector a to unit vector b."""
    axis, dot = np.cross(a, b), float(a @ b)
    if dot < -.999999:          # a full reversal has no least axis; any perpendicular one serves
        axis = unit(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 0, 1)))
        return 2 * np.outer(axis, axis) - np.eye(3)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + k + k @ k / (1 + dot)


def about(axis, angle):
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


def axis_angle(m):
    """A rotation matrix as an ASCII model writes it: unit axis and angle."""
    w = math.sqrt(max(0., 1 + np.trace(m))) / 2
    v = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]]) / 4
    if w > 1e-4:
        v = v / w
    else:                       # half a turn: the axis is the column of the symmetric part
        s = (m + np.eye(3)) / 2
        v = s[:, int(np.argmax(np.diag(s)))]
    n = np.linalg.norm(v)
    return (0., 0., 0., 0.) if n < 1e-9 else (*(v / n), 2 * math.atan2(n, w))


def track(nodes, clip, hand='rhand', start=0.0, end=None, fps=60):
    """The hand's matrices and the body capsules' ends, sampled through a clip."""
    end = clip['length'] if end is None else end
    count = max(2, int(round((end - start) * fps)) + 1)
    times = np.linspace(start, end, count)
    worlds = [sample(nodes, clip['nodes'], t) for t in times]
    rows = [(a, b, r) for a, b, r in BODY if a in nodes and b in nodes]
    return {'length': end - start, 'hand': np.array([w[hand] for w in worlds]),
            'body': np.array([[(w[a][:3, 3], w[b][:3, 3]) for a, b, _ in rows] for w in worlds]), 'radius': np.array([r for *_, r in rows])}


def at(t, time):
    """One track at a time: hand matrix (kept orthonormal) and capsule ends."""
    last = len(t['hand']) - 1
    place = min(max(time / t['length'] if t['length'] else 0, 0), 1) * last
    i = min(int(place), last - 1)
    f = place - i
    hand = (1 - f) * t['hand'][i] + f * t['hand'][i + 1]
    u, _, v = np.linalg.svd(hand[:3, :3])
    hand[:3, :3] = u @ v
    return hand, (1 - f) * t['body'][i] + f * t['body'][i + 1]


class Chain:
    def __init__(self, segments, masses, anchor, rest=(0, 1, 0)):
        require(len(segments) == len(masses) and all(v > 0 for v in (*segments, *masses)), 'One positive mass per positive segment required')
        self.lengths, self.inverse = np.array(segments, float), 1 / np.array(masses, float)
        self.anchor, self.rest = np.array(anchor, float), unit(np.array(rest, float))
        self.p = self.q = None
        self.grip = 0.

    def hang(self, hand):
        top = hand[:3, :3] @ self.anchor + hand[:3, 3]
        down = np.array([0, 0, -1.])
        self.p = np.array([top, *(top + down * s for s in np.cumsum(self.lengths))])
        self.q = self.p.copy()

    def step(self, hand, body, radius, dt=STEP):
        p, q = self.p, self.q
        speed = (p - q) * (1 - DRAG * dt)
        speed[p[:, 2] < FLOOR + .01, :2] *= 1 - self.grip * dt
        speed[:, 2] -= GRAVITY * dt * dt
        self.q, p = p, p + speed
        top = hand[:3, :3] @ self.anchor + hand[:3, 3]
        for _ in range(SWEEPS):
            p[0] = top
            for i, length in enumerate(self.lengths):
                d = p[i + 1] - p[i]
                n = np.linalg.norm(d) or 1e-9
                wa, wb = (0. if i == 0 else self.inverse[i - 1]), self.inverse[i]
                d *= (n - length) / n / (wa + wb)
                p[i] += wa * d
                p[i + 1] -= wb * d
        for (a, b), r in zip(body, radius):         # pushed out of the body, then off the floor
            ab = b - a
            f = np.clip((p[1:] - a) @ ab / max(ab @ ab, 1e-9), 0, 1)
            out = p[1:] - (a + f[:, None] * ab)
            n = np.linalg.norm(out, axis=1)
            near = (n < r) & (n > 1e-6)
            p[1:][near] += out[near] * ((r / n[near] - 1)[:, None])
        p[1:, 2] = np.maximum(p[1:, 2], FLOOR)
        p[0] = top
        self.p = p

    def directions(self):
        d = np.diff(self.p, axis=0)
        return d / np.linalg.norm(d, axis=1)[:, None]


def play(chain, t, seconds, record=None, start=0.0):
    """Run a chain along a track for some seconds, repeating it; returns the directions at the recorded times."""
    steps = max(1, int(round(seconds / STEP)))
    marks = {int(round(v / STEP)) for v in record} if record is not None else set()
    seen = {0: chain.directions()} if 0 in marks else {}
    for k in range(1, steps + 1):
        time = start + k * STEP
        length = t['length']
        chain.step(*at(t, time % length if length and time > length + STEP / 2 else time), t['radius'])
        if k in marks:
            seen[k] = chain.directions()
    return np.array([seen[int(round(v / STEP))] for v in record]) if record is not None else None


def blend(a, b):
    """The track that carries the hand from one pose to another while the body blends into an attack."""
    (ha, ba), (hb, bb) = a, b
    rows = [(f, f * f * (3 - 2 * f)) for f in np.linspace(0, 1, 16)]
    twist = axis_angle(ha[:3, :3].T @ hb[:3, :3])
    hands = []
    for _, f in rows:
        m = np.eye(4)
        m[:3, :3] = ha[:3, :3] @ (about(twist[:3], twist[3] * f) if twist[3] else np.eye(3))
        m[:3, 3] = (1 - f) * ha[:3, 3] + f * hb[:3, 3]
        hands.append(m)
    return {'length': WARM, 'hand': np.array(hands), 'body': np.array([(1 - f) * ba + f * bb for _, f in rows])}


def before(name, clips):
    """The clips that lead to a ground clip, first to last."""
    found = []
    while (name := BEFORE.get(name)) in clips:
        found.insert(0, name)
    return found


def clip_directions(chain, nodes, clip, ready, name, clips=()):
    """The chain's directions at a clip's key times, (keys, segments, 3), with the hand at each."""
    t = track(nodes, clip)
    count = max(2, int(round(clip['length'] * KEYS)) + 1)
    times = np.linspace(0, clip['length'], count)
    lead = before(name, clips)
    chain.grip = 0.
    if lead or not loops(name):
        last = track(nodes, ready)
        chain.hang(at(last, 0)[0])
        play(chain, last, SETTLE)
        pose = at(last, 0)
        for step, following in [(v, track(nodes, clips[v])) for v in lead] + [(name, t)]:
            chain.grip = GRIP if step in BEFORE else 0.
            play(chain, {**blend(pose, at(following, 0)), 'radius': t['radius']}, WARM)
            if step != name:
                play(chain, following, SETTLE if loops(step) else following['length'])
                pose = at(following, following['length'])
    if loops(name):
        cycles = max(2, math.ceil(SETTLE / clip['length'])) if clip['length'] else 1
        if not lead:
            chain.hang(at(t, 0)[0])
        length = max(clip['length'], STEP)
        play(chain, t, cycles * length)
        seen = play(chain, t, length, times)
        f = np.clip((times / length - .6) / .4, 0, 1)[:, None, None]
        seen = (1 - f) * seen + f * seen[0]         # the cycle's end is eased onto its own start
        seen /= np.linalg.norm(seen, axis=2)[..., None]
    else:
        seen = play(chain, t, clip['length'], times)
    return times, seen, [at(t, v)[0] for v in times]


def local_turns(times, directions, hands, rest, looped):
    """Each segment's turn inside its parent at each key, carried through time so that no link spins between keys."""
    keys, count, _ = directions.shape
    frames = np.zeros((keys, count, 3, 3))
    for k in range(keys):
        parent = hands[k][:3, :3]
        for i in range(count):
            if k == 0:
                frames[k, i] = turn(unit(parent @ rest), directions[k, i]) @ parent
            else:
                carried = hands[k][:3, :3] @ hands[k - 1][:3, :3].T @ frames[k - 1, i] if i == 0 else \
                    frames[k, i - 1] @ frames[k - 1, i - 1].T @ frames[k - 1, i]
                frames[k, i] = turn(unit(carried @ rest), directions[k, i]) @ carried
            parent = frames[k, i]
    if looped:          # the twist a cycle has gathered is let out evenly, so its last key is its first
        for i in range(count):
            first, last = hands[0][:3, :3].T @ frames[0, i], hands[-1][:3, :3].T @ frames[-1, i]
            rest_turn = first.T @ last
            angle = axis_angle(rest_turn)
            gathered = angle[3] * float(np.dot(angle[:3], rest))
            for k in range(keys):
                frames[k, i] = frames[k, i] @ about(rest, -gathered * k / (keys - 1))
    out = np.zeros_like(frames)
    for k in range(keys):
        parent = hands[k][:3, :3]
        for i in range(count):
            out[k, i] = parent.T @ frames[k, i]
            parent = frames[k, i]
    return out


def bones(chain, names):
    """The bind tree of a chain: each bone at its parent's far end, pointing along the rest axis."""
    offsets = [chain.anchor, *(chain.rest * v for v in chain.lengths[:-1])]
    return [(name, names[i - 1] if i else None, offsets[i]) for i, name in enumerate(names)]


def clip_text(model, name, clip, moved, times, animroot=None):
    """One clip as ASCII; moved: (chain, names, turns) of every chain that hangs from the model."""
    rows = [f'newanim {name} {model}', f'  length {clip["length"]:.6g}', f'  transtime {clip.get("transition", .25):.6g}',
            f'  animroot {animroot or model}', f'  node dummy {model}', '    parent NULL', '  endnode']
    for chain, names, turns in moved:
        for i, (bone, parent, _) in enumerate(bones(chain, names)):
            rows += [f'  node dummy {bone}', f'    parent {parent or model}', f'    orientationkey {len(times)}']
            rows += [f'      {t:.5f} ' + ' '.join(f'{v:.6f}' for v in axis_angle(turns[k, i])) for k, t in enumerate(times)]
            rows += ['  endnode']
    return '\n'.join([*rows, f'doneanim {name} {model}', ''])


def one_clip(job):
    model, chains, nodes, name, clip, ready, clips = job
    moved = []
    for chain, names in chains:
        times, directions, hands = clip_directions(chain, nodes, clip, ready, name, clips)
        require(np.isfinite(directions).all(), f'The chain came apart in {name}')
        moved.append((chain, names, local_turns(times, directions, hands, chain.rest, loops(name))))
    return clip_text(model, name, clip, moved, times)


def clips_text(model, chains, nodes, clips, ready, jobs=1):
    """Every clip of `clips` ({name: body clip}) as ASCII for one weapon model; `ready` is the stance attacks start from.
    chains: (chain, bone names) of each chain the hand holds."""
    work = [(model, chains, nodes, name, clip, ready, {v: clips[v] for v in before(name, clips)}) for name, clip in clips.items()]
    if jobs < 2:
        return ''.join(map(one_clip, work))
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        return ''.join(pool.map(one_clip, work))
