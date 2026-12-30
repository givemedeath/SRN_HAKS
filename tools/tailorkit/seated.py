"""Seated jacket bindings and overlays. The standalone study reuses a coat without repainting it."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

from tools.armorkit import publish, robe
from tools.armorkit.registry import require
from tools.phenomorpher.phenomorpher.engine import anim_library


# A helper starts at its parent's pivot. In every inherited clip it carries exactly
# the motion its share of skin received before. Only the two seated clips key it.
PARENTS = {'coat_lapt': 'torso_g', 'coat_lapp': 'pelvis_g'}
# Normalized time and forward/up travel in metres at reference waist height.
# The three reference rigs lean furthest forward at 3/4 of sitdown. Gather
# fabric ahead of the bend, then let it settle as the torso straightens.
#                         torso          pelvis
DESCENT = (
    (0.,    (0., 0.),       (0., 0.)),
    (0.125, (0.013, 0.015), (0.013, 0.012)),
    (0.25,  (0.016, 0.025), (0.016, 0.020)),
    (0.375, (0.016, 0.050), (0.012, 0.040)),
    (0.50,  (0.026, 0.095), (0.020, 0.075)),
    (0.625, (0.030, 0.180), (0.040, 0.130)),
    (0.75,  (0., 0.305),    (0.050, 0.210)),
    (0.875, (0., 0.302),    (0.030, 0.219)),
    (1.,    (0.020, 0.220), (0.040, 0.194)),
)
CLIPS = ('sitdown', 'sit')
HEM = {'coat_hemlt': ('torso_g', -1), 'coat_hemrt': ('torso_g', 1),
       'coat_hemlp': ('pelvis_g', -1), 'coat_hemrp': ('pelvis_g', 1)}
HEM_TRAVEL = .050
INSET = {5010: .049, 4020: .034, 4021: .052}
# The fits were made on Human male, Human female and Troll male (`coat_baseline.BODIES`) and reviewed in the client
# there. The other seventeen bodies take the fit of the reviewed body of their kind as a start (user, 2026-12-29:
# "All twenty first"): each is reviewed seated before it ships.


def tucked(body):
    """Whether the hem is drawn in at the hips as the body sits: the women, fitted on the Human woman."""
    return bool(body) and body[1] == 'f'


def broad(body):
    """Whether the blazer's side waist stays down: the Troll men, fitted on the Fit one."""
    return bool(body) and body[:3] == 'pmg'


def helpers(body):
    parents = dict(PARENTS)
    if tucked(body):
        parents.update({key: parent for key, (parent, _) in HEM.items()})
    return {key: {'parent': parent, 'controls': {}} for key, parent in parents.items()}


def ramp(value, start, end):
    t = np.clip((value - start) / (end - start), 0., 1.)
    return t**2 * (3. - 2. * t)


def binding(vertices, bones, matrix, frames, detail, *, body=None, number=None):
    """Split the lower fronts' existing trunk weights without changing other influences."""
    scale = float(detail['scale'])
    root = np.asarray(frames['rootdummy'])[:3, 3]
    size = root[2] / robe.WAIST_HEIGHT
    require(scale > 0 and size > 0, 'A coat and a body of positive scale are required')
    joints = helpers(body)
    require(not set(bones).intersection(joints), 'The jacket already has lap helpers')
    across, forward, height = ((vertices - root) / scale).T
    # Distribute the shortening across the front from lower ribs to hem.
    # Fade smoothly at the sides so the back still hangs behind the seat.
    front = ramp(forward, -.15, .115)
    if broad(body) and number == 5010:
        # Lifting the side waist exposes the Troll's shirt above the flaps.
        # Keep the wider lift only at the bottom where the thighs need it.
        waist = ramp(height, -.22, -.085)
        front += waist * (ramp(forward, -.015, .16) - front)
    if tucked(body):
        require(number in INSET, 'No seated hem fit for this jacket')
        front = ramp(forward, -.055, .10)
    low = np.clip((0.21 - height) / 0.49, 0., 1.)
    share = low * front * (scale / size)
    # The Large Dwarf man's coat is 1.116 of his waist height (2026-12-29): its lowest front takes the whole lift.
    require(share.max() <= 1.15, 'Jacket is out of scale with the seated overlay')
    share = np.minimum(share, 1.)

    def indices(name):
        piece = detail['pieces'][name]
        start, count = piece['firstVertex'], piece['vertices']
        require(0 <= start < start + count <= len(vertices), f'Invalid vertex range for {name}')
        return slice(start, start + count)

    # The tab and slider share one rigid binding. Carry both from the slider.
    for name in ('slider', 'button1', 'button2'):
        if name in detail['pieces']:
            take = indices(name)
            share[take] = share[take].mean()
            if name == 'slider':
                share[indices('pull')] = share[take.start]
    out = np.column_stack([matrix, np.zeros((len(vertices), len(joints)))])
    rest = dict(frames)
    for j, (helper, node) in enumerate(joints.items(), len(bones)):
        parent = node['parent']
        i = bones.index(parent)
        fraction = share
        if helper in HEM:
            # Tuck the lower sides towards the seated hips. Use only the
            # remaining weight on single-parent cloth, preserving the lap lift.
            side = HEM[helper][1]
            if number == 5010:
                # Draw the open side panel in higher up, releasing the back
                # corner where the longer blazer passes over the thigh.
                fraction = ramp(side * across, .165, .26) * ramp(-height, .07, .18)
                fraction *= 1. - .68 * ramp(-height, .205, .28) * ramp(-forward, -.08, .035)
            else:
                fraction = ramp(side * across, .185, .27) * ramp(-height, .115, .245)
            fraction *= (matrix[:, i] == 1.) * INSET[number] * scale / (size * HEM_TRAVEL)
        # The fitted skirt can carry more precision than the native model.
        # Split in native units and keep the original parent total on export.
        out[:, j] = np.minimum(out[:, i], np.round(out[:, i] * fraction, robe.DECIMALS))
        out[:, i] -= out[:, j]
        rest[helper] = frames[parent]
    require((out >= -1e-10).all() and ((out > 1e-10).sum(axis=1) <= robe.INFLUENCES).all(),
            'Lap motion would exceed the skinning limits')
    out[np.abs(out) < 1e-10] = 0.
    return [*bones, *joints], out, rest


def seated_clip(name, data, size, body):
    """At the end of the descent the held pose must take over without a step."""
    require(name in CLIPS and float(data['length']) > 0, f'Unexpected seat clip {name}')
    times, chest, hips = zip(*DESCENT)
    nodes = dict(data['nodes'])
    tracks = {key: np.column_stack((np.zeros(len(times)), offsets))
              for key, offsets in (('coat_lapt', chest), ('coat_lapp', hips))}
    if tucked(body):
        inward = np.asarray(hips)[:, 1] / .22 * HEM_TRAVEL
        for helper, (_, side) in HEM.items():
            tracks[helper] = np.outer(inward, [-side, 0., 0.])
    for helper, track in tracks.items():
        offsets = track if name == 'sitdown' else (track[-1], track[-1])
        at = times if name == 'sitdown' else (0., 1.)
        values = np.asarray(offsets) * size
        nodes[helper] = {'controls': {8: {'times': np.asarray(at) * data['length'], 'values': values}}}
    return {**data, 'nodes': nodes}


def overlay(body, plays, frames):
    """One local overlay per body, inherited by every seated cut on it."""
    name = 'tk_lap1_' + body
    models, _ = plays['body']
    size = float(frames['rootdummy'][2, 3]) / robe.WAIST_HEIGHT
    clips = {}
    for clip in CLIPS:
        owner, data = plays['clips'][clip]
        clips[clip] = seated_clip(clip, data, size, body)
        # Female clips can be rooted on the previous animation model itself, or name the
        # stock root (a_fa) that their carrier renamed: neither is a node of this overlay.
        root = data.get('animroot')
        if root == owner or root in anim_library.STOCK_ROOTS and root not in data['nodes']:
            clips[clip]['animroot'] = name
    layer = {'parent': plays['supermodel'], 'model': body, 'nodes': models[body]['nodes'], 'clips': clips}
    return name, robe.overlay_text(name, layer, extra=helpers(body))


def check_cut(body, number, kind, model, open_front, outfit):
    """Keep the fitted lap and hem settings on the cuts they were made for, on a body of the registry."""
    from tools.armorkit.registry import BODIES
    from .coat_baseline import OVER, OUTFITS
    job = f'coat{number}'
    require(body in BODIES and job in OVER, 'Unknown seated body or robe number')
    require(model == OUTFITS[OVER[job]] and kind == ('blazer' if number == 5010 else 'puffer jacket')
            and open_front == (number != 4020) and outfit and outfit[1] == (5010 if number == 5010 else 4020),
            'Seated cut, opening or underlying outfit does not match the robe number')


def stage_overlay(output, body, plays, frames):
    """Keep the body contract candidate out of the robe resources and pin it in the bake."""
    name, text = overlay(body, plays, frames)
    path = output / 'overlays' / (name + '.mdl')
    path.parent.mkdir()
    path.write_bytes(text.encode('cp1252'))
    parsed = anim_library.load_model(path)
    require(parsed['name'] == name and parsed['parent'] == plays['supermodel'] and set(parsed['clips']) == set(CLIPS),
            'Seated overlay did not round-trip')
    failures = robe.model_failures(path)
    require(not failures, '; '.join(failures))
    return {'name': name, 'parent': plays['supermodel'], 'sha256': publish.sha(path)}


def build(source, output, body_pack, animations):
    """Recreate the exact approved ASCII mesh before changing its skin and supermodel."""
    source, output = Path(source), Path(output)
    report = json.loads((source / 'robe.json').read_text(encoding='utf-8'))
    require(report['built'] == 'tailor' and report['gates']['passed'] and 'detail' in report['fit'],
            'Expected a passing detailed TailorKit jacket')
    body, name = report['body'], report['models']['robe']
    require(name == f"{body}_robe{report['number']}" and len(body) == 4 and body.isalnum() and
            isinstance(report['number'], int), 'Invalid jacket identity')
    with np.load(source / 'robe.npz') as data:
        v, f, weights, bones = data['v'], data['f'], data['matrix'], data['bones'].tolist()
        frames = {key[7:]: data[key] for key in data.files if key.startswith('frame__')}
    original = (source / 'resources' / (name + '.mdl')).read_bytes()
    meshes = publish.ascii_meshes(original.decode('cp1252'))
    uv = np.vstack([m['uv'] for m in meshes]).reshape(-1, 3, 2)
    nodes = {**robe.body_rig(body_pack, body)[0], **robe.helper_nodes()}
    plays = robe.animated(body, body_pack, list(animations))
    base = robe.model_text(name, plays['supermodel'], nodes, body, frames, v, f, uv, bones, weights)
    require(base.encode('cp1252') == original, 'Source skin, geometry, UVs or skeleton do not match the coat')
    layer, motion = overlay(body, plays, frames)
    bones, weights, frames = binding(v, bones, weights, frames, report['fit']['detail'],
                                    body=body, number=report['number'])
    nodes.update(helpers(body))
    text = robe.model_text(name, layer, nodes, body, frames, v, f, uv, bones, weights)
    resources = output / 'resources'
    output.mkdir(parents=True, exist_ok=False)
    resources.mkdir()
    for suffix in ('.plt', '.mtr', 'n.tga', 'r.tga'):
        shutil.copyfile(source / 'resources' / (name + suffix), resources / (name + suffix))
    for model, content in ((layer, motion), (name, text)):
        (resources / (model + '.mdl')).write_bytes(content.encode('cp1252'))
    parsed = anim_library.load_model(resources / (layer + '.mdl'))
    require(parsed['parent'] == plays['supermodel'] and set(parsed['clips']) == set(CLIPS),
            'Seated overlay did not round-trip')
    failures = robe.gates(v, f, bones, weights, nodes)
    for model in (name, layer):
        failures += robe.model_failures(resources / (model + '.mdl'))
    np.savez_compressed(output / 'motion.npz', v=v, f=f, matrix=weights, bones=np.array(bones),
                        **{'frame__' + key: value for key, value in frames.items()})
    record = {'body': body, 'model': name, 'overlay': layer, 'parent': plays['supermodel'],
              'sourceSha256': hashlib.sha256(original).hexdigest(), 'triangles': len(f),
              'resources': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(resources.iterdir())},
              'failures': failures}
    (output / 'motion.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    require(not failures, '; '.join(failures))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', help='A detailed jacket build including robe.npz and resources')
    parser.add_argument('output', help='A new folder for this motion study')
    parser.add_argument('--body-pack', required=True)
    parser.add_argument('--animations', required=True, action='append')
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.output, args.body_pack, args.animations)))


if __name__ == '__main__':
    main()
