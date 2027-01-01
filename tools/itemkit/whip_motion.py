"""whip_motion.py ANIM [--rig FILE]: new motion for the blows in which the base game's whip stood straight up at full length.

ANIM is a folder with the game's own a_ba.mdl. The Whip keeps the base game's clips, and in seven of them the stretched thong
pointed steeply at the sky or swung through the floor (user, 2026-12-31: "the whip stretches up to the sky"). Here the thong stays
coiled until `release`, then hangs from the hand as a chain that trails behind and cracks forward, and is coiled again from
`recoil` to the end. Both are parts of the clip. The result goes into `sources/srn_weapon/melee-rigs/whip.mdl`, and the hand's path
through each blow into `whip-hands.json` beside it, so that the test can follow the thong without the game's files.
"""
import argparse, json, re
from pathlib import Path

import numpy as np

from tools.itemkit import chain_motion as cm

RIG = Path(__file__).resolve().parents[2] / 'sources/srn_weapon/melee-rigs/whip.mdl'
HANDS = RIG.with_name('whip-hands.json')
BONES = ['whipbone0', *(f'whipbone0{i}' for i in range(1, 9))]
REST = np.array([0, 1., 0])
# clip: (release, recoil, share of the speed lost a second, most a joint may bend in degrees, seconds the keys are written early),
# searched for a low, far and even swing that stays so at every delay in LATE
BLOWS = {'1hreach': (.29, .88, 4, 125, 0), '1hslasho': (.17, .6, 1.2, 75, 0), '2wslashr': (.1, .6, 4, 100, .035), '1hcloseh': (.23, .88, 1.2, 100, 0),
         '2wslasho': (.23, .88, 1.2, 75, .07), '2wclosel': (.23, .88, 1.2, 75, 0), '1hclosel': (.23, .88, 1.2, 100, 0)}
LATE = (0, .0175, .035, .0525, .07)     # seconds the game may play the weapon's clip behind the body's (.035 measured in the film, 2027-01-01)


def clip(text, name):
    return re.search(rf'(?ms)^newanim {name} .*?^doneanim {name} [^\n]*\n', text)[0]


def offsets(text):
    """Each bone's place in its parent and the thong's end, from the rig's bind pose."""
    geometry = text[:text.index('endmodelgeom')]
    return np.array([[float(v) for v in re.search(rf'(?s)node dummy {n}\s.*?position ([^\n]+)', geometry)[1].split()] for n in (*BONES, 'fx_node')])


def turns(block):
    """{bone: (times, axis-angle rows)} of one clip."""
    found = {}
    for bone in BONES:
        node = re.search(rf'(?s)node dummy {bone}\s.*?endnode', block)[0]
        rows = np.array([[float(v) for v in r.split()] for r in re.search(r'orientationkey[^\n]*\n(.*?)\n\s*endlist', node, re.S)[1].splitlines()])
        found[bone] = rows[:, 0], rows[:, 1:]
    return found


def frames(block, time):
    """Each bone's turn in the weapon at a time."""
    total, out = np.eye(3), []
    for times, rows in turns(block).values():
        mats = [cm.about(r[:3] / (np.linalg.norm(r[:3]) or 1), r[3]) if r[3] else np.eye(3) for r in rows]
        i = int(np.clip(np.searchsorted(times, time, side='right') - 1, 0, len(times) - 1)); j = min(i + 1, len(times) - 1)
        f = 0 if i == j else min(1, (time - times[i]) / (times[j] - times[i]))
        total = total @ slerp(mats[i], mats[j], f); out.append(total)
    return out


def slerp(a, b, f):
    turn = cm.axis_angle(a.T @ b)
    return a @ cm.about(np.array(turn[:3]), turn[3] * f) if turn[3] else a


def joints(hand, bones, off):
    """Where the thong's joints and its end lie in the world."""
    p = [hand[:3, :3] @ off[0] + hand[:3, 3]]
    for o, f in zip(off[1:], bones): p.append(p[-1] + hand[:3, :3] @ f @ o)
    return np.array(p)


class Thong(cm.Chain):
    """A chain that does not fold: leather bends at most `fold` degrees at a joint, the first one against the handle."""
    fold = 95

    def step(self, hand, body, radius, dt=cm.STEP):
        super().step(hand, body, radius, dt)
        p = np.vstack([hand[:3, 3], self.p]); part = np.linalg.norm(np.diff(p, axis=0), axis=1); cos = np.cos(np.radians(self.fold))
        part[0] = np.linalg.norm(self.anchor); part[1:] = self.lengths
        least = np.sqrt(part[:-1] ** 2 + part[1:] ** 2 + 2 * part[:-1] * part[1:] * cos)
        for _ in range(8):
            for i, far in enumerate(least):         # a joint's two neighbours are kept apart; the handle does not give way
                d = p[i + 2] - p[i]; n = np.linalg.norm(d) or 1e-9
                if n < far:
                    move = d / n * (far - n)
                    if i < 2: p[i + 2] += move
                    else: p[i] -= move / 2; p[i + 2] += move / 2
            for i in range(1, len(part)):
                d = p[i + 1] - p[i]; n = np.linalg.norm(d) or 1e-9; move = d * (part[i] - n) / n
                if i == 1: p[i + 1] += move
                else: p[i] -= move / 2; p[i + 1] += move / 2
        p[2:, 2] = np.maximum(p[2:, 2], cm.FLOOR); self.p = p[1:]


def swing(track, length, coil, off, release, recoil, drag, fold, lead=0, keys=30):
    """(key times, each bone's turn in its parent at each key, the last still key) of one blow, written `lead` seconds early."""
    count = int(round(length * keys)) + 1; times = np.linspace(0, length, count); hold = int(round(release * (count - 1)))
    chain = Thong(np.linalg.norm(off[1:], axis=1), np.linspace(1, .15, len(BONES)), off[0]); chain.fold = fold; usual, cm.DRAG = cm.DRAG, drag
    hands = [cm.at(track, t)[0] for t in times]; time = times[hold]
    chain.p = joints(hands[hold], coil, off); chain.q = joints(cm.at(track, time - cm.STEP)[0], coil, off)
    local = lambda fs: [a.T @ b for a, b in zip([np.eye(3), *fs], fs)]
    rest = local(coil); out = [rest] * (hold + 1); before = hands[hold][:3, :3]; world = [before @ f for f in coil]
    try:
        for k in range(hold + 1, count):
            for _ in range(int(round((times[k] - times[k - 1]) / cm.STEP))):
                time += cm.STEP; chain.step(*cm.at(track, min(time, length)), track['radius'])
            hand = hands[k][:3, :3]; now, parent, old = [], hand, before       # every bone is carried along, so that none spins between keys
            for i, d in enumerate(chain.directions()):
                carried = parent @ old.T @ world[i]; now.append(cm.turn(cm.unit(carried @ REST), d) @ carried); old, parent = world[i], now[-1]
            world, before = now, hand; g = np.clip((times[k] / length - recoil) / (1 - recoil), 0, 1); g = g * g * (3 - 2 * g)
            out.append([slerp(a, b, g) for a, b in zip(local([hand.T @ f for f in now]), rest)])
    finally: cm.DRAG = usual
    return (np.r_[0, times[hold:] - lead, length], [rest, *out[hold:], rest], 1) if lead else (times, out, hold)


def write(block, times, out, hold):
    """The clip with its turns replaced; the still start keeps only its first and last key."""
    use = [k for k in range(len(times)) if k in (0, hold) or k > hold]
    for i, bone in enumerate(BONES):
        rows = [f'      {times[k]:.5f} ' + ' '.join(f'{v:.6f}' for v in cm.axis_angle(out[k][i])) for k in use]
        block, n = re.subn(rf'(?s)(node dummy {bone}\s[^\n]*(?:\n[^\n]*)??\n\s*)orientationkey[^\n]*\n.*?\n(\s*endlist)',
                           lambda m: f'{m[1]}orientationkey {len(use)}\n' + '\n'.join(rows) + f'\n{m[2]}', block, count=1)
        if n != 1: raise ValueError(f'{bone} has no turns to replace')
    return block


def facts(points):
    """How a stretched thong lies through a blow: steepest angle upwards, lowest and highest point in metres, farthest forward of the hand."""
    d = points[:, -1] - points[:, 0]; s = np.linalg.norm(d, axis=1); steep = np.degrees(np.arcsin(np.clip(d[:, 2] / np.maximum(s, 1e-9), -1, 1)))
    return {'steep': float(np.where(s > 1.1, steep, -90).max()), 'low': float(points[:, :, 2].min()), 'high': float(points[:, :, 2].max()), 'reach': float(d[:, 1].max())}


def follow(text, hands, late=0):
    """facts of every blow whose hand path is given, the thong `late` seconds behind the hand."""
    off = offsets(text); found = {}
    for name, h in hands.items():
        block = clip(text, name); n = len(h['hand'])
        found[name] = facts(np.array([joints(np.array(m), frames(block, max(0, h['length'] * k / (n - 1) - late)), off) for k, m in enumerate(h['hand'])]))
    return found


def main():
    from tools.phenomorpher.phenomorpher.engine.anim_library import load_model
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0]); a.add_argument('anim', type=Path); a.add_argument('--rig', type=Path, default=RIG); a = a.parse_args()
    text = a.rig.read_text(encoding='ascii'); body = load_model(a.anim / 'a_ba.mdl')['clips']; nodes = load_model(RIG.parents[3] / 'srn_body/pmh0.mdl')['nodes']
    off = offsets(text); coil = frames(clip(text, '1hreadyr'), 0); hands = {}
    for name, settings in BLOWS.items():
        track = cm.track(nodes, body[name]); length = body[name]['length']; old = clip(text, name)
        text = text.replace(old, write(old, *swing(track, length, coil, off, *settings)))
        hands[name] = {'length': length, 'hand': [[[round(float(v), 5) for v in r] for r in cm.at(track, t)[0]] for t in np.linspace(0, length, 31)]}
    a.rig.write_text(text, encoding='ascii', newline='\n'); a.rig.with_name(HANDS.name).write_text(json.dumps(hands) + '\n', encoding='ascii', newline='\n')
    for late in LATE:
        for name, v in follow(text, hands, late).items(): print(late, name, {k: round(x, 2) for k, x in v.items()})


if __name__ == '__main__': main()
