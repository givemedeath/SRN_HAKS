"""Whether the trousers stand through a gear belt's hip cloth as the wearer stands, walks and runs.

A belt-slot skin is fitted at rest, and its weights decide where it goes when the legs move. Weighted as an apron's
skirt, the hip cloth cleared the Human female's hips by a centimetre at rest and they stood through it standing;
weighted to the hips down to the hip's joint, her thigh stood 6 cm through it running (client and measured,
2026-12-22). This reads a build's own belt skin, its weights and its trousers, poses them through the body's clips
and measures: `python -m tools.tailorkit.gear_motion BUILD --body pfh0 --number 7070 --animations STOCK`. It fails
over `LIMIT`. Run it after a gear belt's build, on each body, before the client."""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

from tools.armorkit import lanyard, measure, registry, robe, seams
from tools.armorkit.registry import require
from . import gear, utility
from .tailor import STRAP

LIMIT = 0.003  # metres of trousers through the cloth that pass: under the cloth's own thickness
CLIPS = (('pause1', 'walk', 'run'), (0.0, 0.2, 0.4, 0.6, 0.8))  # the clips read, and the shares of each
EDGE = np.radians(4.0)  # round from the cloth's front and rear edges, and 1.2 cm under its top: what lies there is beside it, not under it


def skin(path):
    """(vertices, faces, {bone: weights}) of an ASCII model's skin, in the model's own space."""
    text = Path(path).read_text(encoding='cp1252')
    blocks = [block for block in re.split(r'\nnode ', text)[1:] if block.startswith('skin')]
    require(len(blocks) == 1, f'{path} holds {len(blocks)} skins: a belt part is one')
    block = blocks[0]

    def rows(key):
        found = re.search(rf'\n\s*{key} (\d+)\n', block)
        require(found is not None, f'{path}: its skin has no {key}')
        return block[found.end():].split('\n')[:int(found.group(1))]
    vertices = np.array([[float(x) for x in row.split()[:3]] for row in rows('verts')])
    faces = np.array([[int(x) for x in row.split()[:3]] for row in rows('faces')])
    weights = {}
    for index, row in enumerate(rows('weights')):
        words = row.split()
        for bone, value in zip(words[::2], words[1::2]):
            weights.setdefault(bone, np.zeros(len(vertices)))[index] = float(value)
    return vertices, faces, weights


def hung(build):
    """Whether the build in `build` is of a design whose belt carries a hip cloth: only that is read here. Without
    one a holster or a leg pouch lay where the cloth would and was read as it: the Aurora Angels, who wear none, failed
    at 79 mm (2026-12-23)."""
    from . import design
    model = json.loads((Path(build) / 'bake.json').read_text(encoding='utf-8'))['model']
    belt = design.load(design.DESIGNS / f'{model}.json')['garments'].get('belt') or {}
    return 'hip cloth' in (belt.get('pieces') or ())


def hip_cloth(v, f, weights, centre, top):
    """The faces of a belt part's skin (`skin`, about the belt's `centre`) that are its hip cloth and the sash before
    it: round the wearer's left, on neither the chest nor the right thigh, and under `top`, the belt's lower edge.
    Their top row is drawn up behind the belt (`gear.TUCK`): a face is theirs with every point under that row and one
    under the edge. Read by the edge alone, the row's faces were left out, 96 of 2008 on each Human body, and the
    hips went unread from the belt down to the first row under it (review of PR 288, 2026-12-24)."""
    v, f = np.asarray(v, float), np.asarray(f, int)
    rear = gear.CLOTH[1]
    around = np.arctan2(v[:, 0] - centre[0], v[:, 1] - centre[1])
    mine = (around > rear - 2 * EDGE) & (around < 2 * EDGE)  # the cloth and the sash before it
    for other in ('rthigh_g', 'torso_g'):  # not the holster's straps, whose points by the crotch lie at any angle round the middle
        mine &= weights.get(other, np.zeros(len(v))) == 0
    under = mine & (v[:, 2] < top + 0.002)
    tucked = mine & (v[:, 2] < top + 0.002 + gear.TUCK + 0.002)
    return f[tucked[f].all(axis=1) & under[f].any(axis=1)]


def through(build, body, number, body_pack, animations, clips=CLIPS):
    """{'worst': metres, 'points': count, 'where': (clip, share, part)}: the most the trousers' hips and left thigh
    stand outside the hip cloth of the build in `build` over the poses of `clips`."""
    from tools.phenomorpher.phenomorpher.engine import native_motion
    resources = Path(build) / 'resources'
    nodes, bind, _ = robe.body_rig(body_pack, body)
    part = lambda token: measure.mesh((resources / (registry.model_name(body, token, number) + '.mdl')).read_bytes(), registry.model_name(body, token, number),
                                      np.asarray(bind[seams.BONES[token]], float))[:2]
    hips, leg = part('pelvis'), part('legl')
    v, f, weights = skin(resources / (registry.model_name(body, 'belt', number) + '.mdl'))
    v = v + np.asarray(bind[seams.BONES['belt']], float)[:3, 3]
    centre = np.asarray(bind['belt_g'], float)[:3, 3]
    hip, knee = float(np.asarray(bind['lthigh_g'])[2, 3]), float(np.asarray(bind['lshin_g'])[2, 3])
    top = centre[2] - utility.DRESS_DROP - STRAP[0] / 2 - 0.001
    front, rear, foot = gear.CLOTH[:3]
    cloth = hip_cloth(v, f, weights, centre, top)
    require(len(cloth), f'{build}: its belt part has no hip cloth')
    plays = robe.animated(body, body_pack, [str(animations)])
    models, owners = plays['body']
    skeleton = robe.robe_nodes({**nodes, **robe.helper_nodes()}, {**bind, **robe.helper_rest(bind)}, body)
    moved = lambda points, by: points @ by[:3, :3].T + by[:3, 3]
    out = {'worst': 0.0, 'points': 0, 'where': None, 'poses': 0}
    for clip in clips[0]:
        require(clip in owners and clip in plays['clips'], f'{body} plays no {clip} (--animations)')
        length = float(models[owners[clip]['owner']]['clips'][clip]['length'])
        for share in clips[1]:
            posed = native_motion.sample(skeleton, robe.robe_keys(clip, *plays['clips'][clip], body), share * length)
            back = np.linalg.inv(np.asarray(posed['pelvis_g'], float) @ np.linalg.inv(np.asarray(bind['pelvis_g'], float)))  # all against the hips
            carry = {bone: back @ np.asarray(posed[bone], float) @ np.linalg.inv(np.asarray(bind[bone], float)) for bone in weights}
            worn = sum(weight[:, None] * moved(v, carry[bone]) for bone, weight in weights.items())
            thigh = back @ np.asarray(posed['lthigh_g'], float) @ np.linalg.inv(np.asarray(bind['lthigh_g'], float))
            out['poses'] += 1
            for name, points in (('hips', hips[0]), ('thigh', moved(leg[0], thigh))):
                rel = points - centre
                turn = np.arctan2(rel[:, 0], rel[:, 1])
                under = (turn > rear + EDGE) & (turn < front - EDGE) & (points[:, 2] < top - 0.012) & (points[:, 2] > hip - foot * (hip - knee) + 0.03)
                at = points[under]
                ways = rel[under] * np.array([1.0, 1.0, 0.0])
                ways /= np.maximum(np.linalg.norm(ways, axis=1, keepdims=True), 1e-9)
                beyond, _ = lanyard.hits(at + 1e-4 * ways, ways, worn, cloth)
                behind, _ = lanyard.hits(at - 1e-4 * ways, -ways, worn, cloth)
                outside = ~np.isfinite(beyond) & np.isfinite(behind) & (behind < 0.08)
                out['points'] += int(outside.sum())
                if outside.any() and float(behind[outside].max()) > out['worst']:
                    out['worst'], out['where'] = round(float(behind[outside].max()), 4), (clip, share, name)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('build', type=Path, help="an outfit's build folder for one body")
    parser.add_argument('--body', required=True)
    parser.add_argument('--number', type=int, required=True)
    parser.add_argument('--body-pack', default='srn_body')
    parser.add_argument('--animations', type=Path, required=True, help="the base game's animation models")
    args = parser.parse_args(argv)
    if not hung(args.build):
        print(json.dumps({'applies': False, 'passed': True, 'why': 'its belt carries no hip cloth'}))
        return 0
    found = through(args.build, args.body, args.number, args.body_pack, args.animations)
    found['passed'] = found['worst'] <= LIMIT
    print(json.dumps(found))
    return 0 if found['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
