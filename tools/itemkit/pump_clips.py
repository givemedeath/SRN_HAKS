"""The clips of the pump guns: the left hand on the fore-end, pulling it back after the shot (user, 2026-12-24: "both").

`fire_sg` and `ready_sg` shipped before there was a shotgun, solved on the AK-98: the hand starts 4.5 cm behind the middle
of the Remington 990's and the Defiance T-250's fore-ends and pulls 12 cm. Here every slot's shipped clip is solved again on
their marks (`traced_pistols.PUMP_HOLD`): the same motion and timing, another place and a shorter pull. `fire_psg` and
`ready_psg` are new: the same shot and stance for a pump gun of the pistol class, the Remington Roomsweeper. They come from the
shotgun's clips, because the pistol's hold the gun at arm's length, where no left hand reaches past the grip. Everything else in `a_ba_custom.mdl` stays byte-identical.

    python -m tools.itemkit.pump_clips OUT.mdl [--bodies srn_body]
"""
import argparse
import json
from pathlib import Path
import re

import numpy as np

from . import combat_clip_pilot as pilot, procgun
from .traced_pistols import LEVEL, PUMP_HOLD

ROOMSWEEPER = (-.158, .102), .036      # m along the hand's frame (z, y): the underside of its pump at the middle, and its travel
KEYS = sorted({t for t, _ in procgun.PUMP} | {round(.04 * i, 2) for i in range(26)})      # between the shipped clip's few keys a dwarf's palm, whose gun is pulled 12 cm in, left the pump by 27 mm
STROKES = [(t, float(np.interp(t, *zip(*procgun.PUMP)))) for t in KEYS]
SMALL_LEVEL = 17.                      # degrees: a pistol's bore over the hand's axis


def line(hold, level):
    """The palm's path under a pump: from its place at rest to the end of the pull, along the bore."""
    (z, y), travel = hold; turn = np.radians(level); y -= pilot.PALM_CLEARANCE
    return (z, y), (z + travel * np.cos(turn), y - travel * np.sin(turn))


def marks(hold, level, pump=True):
    path = line(hold, level)
    return {'correction': tilted(level), 'line': path, 'front': path[0][0], 'rear': path[0][0], 'pump': path[1][0] if pump else None, 'strokes': STROKES if pump else ()}


def slots():
    """(slot, body model) of every clip: each race and sex, and the females' Large bodies."""
    for slot, prefix in pilot.SLOTS.items():
        yield slot, f'{prefix}0'
        if slot.endswith('f'): yield f'{slot}l', f'{prefix}2'


def block(text, name):
    found = re.search(rf'(?ms)^newanim {name} a_ba_custom\n.*?^doneanim {name} a_ba_custom\n', text)
    if found is None: raise ValueError(f'No {name} (CRLF text, or the wrong model?)')
    return found


def tilted(level):
    """The turn of the right hand that aims a bore at `level` degrees where the shotgun clip aims one at LEVEL."""
    a = np.radians(level - LEVEL); return np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])


def elbow(root, clip):
    """Where the left elbow points while the gun is held ready, in the torso's frame. The recoil throws the elbow of a dwarf, whose gun
    is pulled 12 cm in, across the line from shoulder to hand; followed there, the arm turned over within a frame."""
    pose = pilot.sample(root['nodes'], pilot.sampled_nodes(clip, {n: r['parent'] for n, r in root['nodes'].items()}), 0.)
    return pose['torso_g'][:3, :3].T @ (pose['lforearm_g'][:3, 3] - pose['lbicep_g'][:3, 3])


def solved(text, slot, root):
    """The four clips of one body: {name: clip}, and how far (m) each pair pulls the gun towards the left shoulder."""
    fire, ready = (pilot.read_clip(text, f'{stem}_sg_{slot}') for stem in ('fire', 'ready')); made = {}; pulls = {}
    held = {'elbow': elbow(root, ready)}
    for new, hold, level in (('sg', PUMP_HOLD, LEVEL), ('psg', ROOMSWEEPER, SMALL_LEVEL)):
        made[f'fire_{new}'] = pilot.solve_support(fire, root, {**marks(hold, level), **held}); pulls[new] = round(made[f'fire_{new}']['pull'], 2)
        made[f'ready_{new}'] = pilot.solve_support(ready, root, {**marks(hold, level, pump=False), **held}, least=made[f'fire_{new}']['pull'])
    return made, pulls


def spliced(text, bodies):
    """The shipped `a_ba_custom` with both shotgun clips of every slot replaced and the two new ones behind them."""
    pulls = {}
    for slot, body in slots():
        root = pilot.load_model(Path(bodies) / f'{body}.mdl'); made, pulls[slot] = solved(text, slot, root)
        for stem, clip in made.items():
            name = f'{stem}_{slot}'; written = lambda tree: pilot.clip_text(name, 'a_ba_custom', clip, pilot.clip_tree(tree))
            if stem.endswith('_sg'): at = block(text, name); text = text[:at.start()] + written(at[0]) + text[at.end():]      # these come first, so the new ones land behind them
            else:
                if re.search(rf'(?m)^newanim {name} ', text): raise ValueError(f'{name} already exists')
                at = block(text, f"{stem.replace('psg', 'sg')}_{slot}"); text = text[:at.end()] + written(at[0]) + text[at.end():]
    return text, pulls


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0]); parser.add_argument('out', type=Path); parser.add_argument('--bodies', type=Path, default=pilot.REPO / 'srn_body')
    a = parser.parse_args(argv); text, pulls = spliced((a.bodies / 'a_ba_custom.mdl').read_bytes().decode('cp1252'), a.bodies)
    a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_bytes(text.encode('cp1252')); print(json.dumps({'bytes': len(text), 'pullMetres': pulls}))


if __name__ == '__main__': main()
